#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

@interface DemoModel : NSObject
@property (nonatomic, copy) NSString * name;
@property (nonatomic, strong) NSMutableString * nick;
@property (nonatomic, strong) NSNumber * total;
@property (nonatomic, assign) NSUInteger uid;
@property (nonatomic, strong) NSDate * createdAt;
@property (nonatomic, strong) NSURL * homepage;
@property (nonatomic, copy) NSData * payload;
@property (nonatomic, copy) NSSet * tags;
@property (nonatomic, strong) NSMutableDictionary * extra;

+ (instancetype)modelWithDictionary:(NSDictionary *)dictionary;
- (instancetype)initWithDictionary:(NSDictionary *)dictionary;

@end

NS_ASSUME_NONNULL_END
